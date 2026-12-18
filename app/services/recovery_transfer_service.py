from datetime import datetime, timezone

from sqlalchemy import update

from app import db

from app.models import (
    DemandRequest,
    AtharPass,
    RecoveryTransfer
)

from app.services.recovery_service import (
    find_recovery_options
)

from app.services.pass_service import generate_pass


class RecoveryTransferError(Exception):
    pass


def accept_recovery(token, offer_id, quoted_total_fils, expected_schedule=None):

    try:

        original_pass = AtharPass.query.filter_by(
            pass_token=token
        ).first()

        if original_pass is None:
            raise RecoveryTransferError("Invalid pass.")

        original_id = original_pass.demand_request_id

        # Acquire a database write lock and verify
        # that the request is still eligible.

        result = db.session.execute(
            update(DemandRequest)
            .where(
                DemandRequest.id == original_id,
                DemandRequest.status.in_(
                    ("unmet", "recovery_proposed")
                ),
                DemandRequest.consent_given.is_(True),
                DemandRequest.is_demo.is_(True)
            )
            .values(status=DemandRequest.status)
        )

        if result.rowcount != 1:
            raise RecoveryTransferError(
                "This request is no longer available "
                "for recovery."
            )

        db.session.expire_all()

        original = db.session.get(
            DemandRequest, original_id
        )

        original_pass = original.athar_pass

        if original_pass.status != "pending_recovery":
            raise RecoveryTransferError(
                "Invalid recovery pass status."
            )

        expiry = original_pass.expires_at

        if expiry:

            if expiry.tzinfo is None:
                expiry = expiry.replace(
                    tzinfo=timezone.utc
                )

            if expiry <= datetime.now(timezone.utc):
                raise RecoveryTransferError(
                    "Your Athar Pass has expired."
                )

        existing = RecoveryTransfer.query.filter_by(
            original_demand_id=original.id
        ).first()

        if existing:
            raise RecoveryTransferError(
                "An alternative has already been selected."
            )

        # Recalculate recommendations using the
        # latest database conditions.

        options = find_recovery_options(original)

        selected = next(
            (
                option for option in options
                if option["offer_id"] == offer_id
            ),
            None
        )

        if selected is None:
            raise RecoveryTransferError(
                "This alternative is no longer available. "
                "Please review the updated options."
            )

        if selected["total_price_fils"] != quoted_total_fils:
            raise RecoveryTransferError(
                "The estimated price has changed. "
                "Please review it before accepting."
            )

        if original.itinerary and selected["schedule_label"] != expected_schedule:
            raise RecoveryTransferError("The proposed session has changed or was not accepted. Review the updated options.")

        replacement = DemandRequest(
            source_festival_id=original.source_festival_id,
            destination_festival_id=(
                original.destination_festival_id
            ),
            offer_id=selected["offer_id"],
            quantity=original.quantity,
            quoted_price_fils=selected["price_fils"],
            status="requested",
            consent_given=True,
            is_demo=True
        )

        db.session.add(replacement)
        db.session.flush()

        if original.itinerary:
            from app.services.itinerary_service import require_fit, attach_itinerary, ItineraryError
            window = original.itinerary.window
            try:
                schedule = require_fit(original.source_festival, replacement.offer, window)
            except ItineraryError as error:
                raise RecoveryTransferError(str(error)) from error
            attach_itinerary(replacement, window, schedule)
        replacement_pass = generate_pass(replacement)

        replacement_pass.expires_at = (
            original_pass.expires_at
        )

        transfer = RecoveryTransfer(
            original_demand_id=original.id,
            replacement_demand_id=replacement.id,
            original_value_fils=(
                original.potential_value_fils
            ),
            replacement_value_fils=(
                replacement.potential_value_fils
            )
        )

        db.session.add(transfer)

        # Keep the original request for attribution,
        # but exclude it from active demand totals.

        original.status = "transferred"
        original_pass.status = "transferred"

        new_token = replacement_pass.pass_token

        db.session.commit()

        return new_token

    except Exception:

        db.session.rollback()
        raise
