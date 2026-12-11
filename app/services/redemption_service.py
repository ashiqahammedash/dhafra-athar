from datetime import datetime, timezone

from sqlalchemy import update

from app import db

from app.models import (
    AtharPass,
    DemandRequest,
    Transaction
)


class RedemptionError(Exception):
    pass


def pass_is_current(athar_pass):

    expiry = athar_pass.expires_at

    if expiry is None:
        return False

    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    return expiry > datetime.now(timezone.utc)


def redeem_pass(token, business_id):

    try:

        athar_pass = AtharPass.query.filter_by(
            pass_token=token
        ).first()

        if athar_pass is None:
            raise RedemptionError("Invalid Athar Pass.")

        demand = athar_pass.demand_request

        if (
            demand.offer.business_id != business_id
            or not demand.is_demo
            or not demand.offer.is_demo
            or not demand.offer.business.is_demo
        ):
            raise RedemptionError(
                "This pass does not belong to your business."
            )

        # Atomically claim the confirmed request.

        result = db.session.execute(
            update(DemandRequest)
            .where(
                DemandRequest.id == demand.id,
                DemandRequest.status == "confirmed"
            )
            .values(status="redeemed")
        )

        if result.rowcount != 1:
            raise RedemptionError(
                "Pass is not confirmed or has already been redeemed."
            )

        db.session.expire_all()

        if athar_pass.status != "confirmed":
            raise RedemptionError(
                "Pass is not eligible for redemption."
            )

        if not pass_is_current(athar_pass):
            raise RedemptionError("Athar Pass has expired.")

        existing = Transaction.query.filter_by(
            pass_id=athar_pass.id
        ).first()

        if existing:
            raise RedemptionError(
                "This experience has already been recorded."
            )

        now = datetime.now(timezone.utc)

        athar_pass.status = "redeemed"
        athar_pass.redeemed_at = now

        transaction = Transaction(
            pass_id=athar_pass.id,
            amount_fils=demand.potential_value_fils,
            verification_status="simulated",
            is_demo=True,
            completed_at=now
        )

        db.session.add(transaction)

        # Keep reserved capacity allocated because
        # the experience has now been consumed.

        db.session.commit()

        return transaction

    except Exception:

        db.session.rollback()
        raise
