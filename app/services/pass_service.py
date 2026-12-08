
from datetime import datetime, timedelta, timezone
import secrets

from app import db
from app.models import AtharPass


def generate_pass(demand_request):

    existing_pass = AtharPass.query.filter_by(
        demand_request_id=demand_request.id
    ).first()

    if existing_pass:
        return existing_pass

    token = secrets.token_urlsafe(24)

    while AtharPass.query.filter_by(
        pass_token=token
    ).first():

        token = secrets.token_urlsafe(24)

    athar_pass = AtharPass(
        demand_request_id=demand_request.id,
        pass_token=token,
        status="issued",
        issued_at=datetime.now(timezone.utc),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(days=365)
        )
    )

    db.session.add(athar_pass)
    db.session.flush()

    return athar_pass
