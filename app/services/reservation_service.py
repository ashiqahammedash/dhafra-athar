from datetime import datetime, timezone

from sqlalchemy import update, select

from app import db
from app.models import Offer, DemandRequest


class ReservationError(Exception):
    pass


def process_reservation(demand_id, business_id, action):

    if action not in ("confirm", "decline"):
        raise ReservationError("Invalid reservation action.")

    try:

        owned_offers = select(Offer.id).where(
            Offer.business_id == business_id
        )

        # Atomically claim a pending request.
        result = db.session.execute(
            update(DemandRequest)
            .where(
                DemandRequest.id == demand_id,
                DemandRequest.offer_id.in_(owned_offers),
                DemandRequest.status == "requested"
            )
            .values(
                status="confirmed"
                if action == "confirm"
                else "unmet"
            )
        )

        if result.rowcount != 1:
            raise ReservationError(
                "Request unavailable or already processed."
            )

        demand = db.session.get(
            DemandRequest, demand_id
        )

        athar_pass = demand.athar_pass

        if not athar_pass or athar_pass.status != "issued":
            raise ReservationError("Invalid Athar Pass.")

        expiry = athar_pass.expires_at

        if expiry:
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)

            if expiry <= datetime.now(timezone.utc):
                raise ReservationError("Athar Pass expired.")

        if demand.quantity < 1:
            raise ReservationError("Invalid request quantity.")

        # A declined request remains available for recovery.
        if action == "decline":

            athar_pass.status = "pending_recovery"

            db.session.commit()

            return "unmet"

        if demand.itinerary:
            from app.services.itinerary_service import require_fit, ItineraryError
            plan = demand.itinerary
            try:
                schedule = require_fit(demand.source_festival, demand.offer, plan.window)
            except ItineraryError as exc:
                raise ReservationError(str(exc)) from exc
            if (schedule["slot_start"], schedule["slot_end"], schedule["travel"], schedule["buffer"]) != (
                plan.session_start, plan.session_end, plan.travel_minutes, plan.buffer_minutes
            ):
                raise ReservationError("The demo session changed; decline this request so the visitor can review alternatives.")

        # Allocate capacity atomically.
        allocation = db.session.execute(
            update(Offer)
            .where(
                Offer.id == demand.offer_id,
                Offer.business_id == business_id,
                Offer.active.is_(True),
                Offer.reserved_capacity >= 0,
                Offer.total_capacity
                - Offer.reserved_capacity >= demand.quantity
            )
            .values(
                reserved_capacity=(
                    Offer.reserved_capacity + demand.quantity
                )
            )
        )

        # Capacity may have changed since submission.
        if allocation.rowcount != 1:

            demand.status = "unmet"
            athar_pass.status = "pending_recovery"

            db.session.commit()

            return "unmet"

        athar_pass.status = "confirmed"

        db.session.commit()

        return "confirmed"

    except Exception:

        db.session.rollback()
        raise
